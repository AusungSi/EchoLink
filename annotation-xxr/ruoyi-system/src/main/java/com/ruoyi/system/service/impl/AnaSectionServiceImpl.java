package com.ruoyi.system.service.impl;

import java.security.Provider;
import java.util.List;

import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.common.utils.DateUtils;
import com.ruoyi.system.domain.AnaAnnotation;
import com.ruoyi.system.domain.AnaForm;
import com.ruoyi.system.domain.AnaPoint;
import com.ruoyi.system.domain.dto.AnaAnnotationDto;
import com.ruoyi.system.mapper.AnaAnnotationMapper;
import com.ruoyi.system.mapper.AnaFormMapper;
import com.ruoyi.system.mapper.AnaPointMapper;
import com.ruoyi.system.service.IAnaAnnotationService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.ruoyi.system.mapper.AnaSectionMapper;
import com.ruoyi.system.domain.AnaSection;
import com.ruoyi.system.service.IAnaSectionService;
import org.springframework.util.CollectionUtils;


@Service
public class AnaSectionServiceImpl extends ServiceImpl<AnaSectionMapper,AnaSection> implements IAnaSectionService {
    @Autowired
    private AnaSectionMapper anaSectionMapper;

    @Autowired
    private AnaAnnotationMapper anaAnnotationMapper;
    @Autowired
    private AnaPointMapper anaPointMapper;
    @Autowired
    private AnaFormMapper anaFormMapper;

    /**
     * 查询切片
     *
     * @param id 切片主键
     * @return 切片
     */
    @Override
    public AnaSection selectAnaSectionById(Long id) {
        return anaSectionMapper.selectAnaSectionById(id);
    }

    /**
     * 查询切片列表
     *
     * @param anaSection 切片
     * @return 切片
     */
    @Override
    public List<AnaSection> selectAnaSectionList(AnaSection anaSection) {
        return anaSectionMapper.selectAnaSectionList(anaSection);
    }

    /**
     * 新增切片
     *
     * @param anaSection 切片
     * @return 结果
     */
    @Override
    public int insertAnaSection(AnaSection anaSection) {
        anaSection.setCreateTime(DateUtils.getNowDate());
        return anaSectionMapper.insertAnaSection(anaSection);
    }

    /**
     * 修改切片
     *
     * @param anaSection 切片
     * @return 结果
     */
    @Override
    public int updateAnaSection(AnaSection anaSection) {
        anaSection.setUpdateTime(DateUtils.getNowDate());
        return anaSectionMapper.updateAnaSection(anaSection);
    }

    /**
     * 批量删除切片
     *
     * @param ids 需要删除的切片主键
     * @return 结果
     */
    @Override
    public int deleteAnaSectionByIds(Long[] ids) {
        return anaSectionMapper.deleteAnaSectionByIds(ids);
    }

    /**
     * 删除切片信息
     *
     * @param id 切片主键
     * @return 结果
     */
    @Override
    public int deleteAnaSectionById(Long id) {
        return anaSectionMapper.deleteAnaSectionById(id);
    }

    @Override
    public List<AnaSection> getList(Long patientId) {
        AnaSection anaSectionParam = new AnaSection();
        anaSectionParam.setPatientId(patientId);
        anaSectionParam.setDelFlag("0");
        // 查询切片
        List<AnaSection> sectionList = anaSectionMapper.selectAnaSectionList(anaSectionParam);
        if (!CollectionUtils.isEmpty(sectionList)) {
            sectionList.forEach(l -> {
                // 查询标记
                AnaAnnotation anaAnnotationParam = new AnaAnnotation();
                anaAnnotationParam.setSectionId(l.getId());
                anaAnnotationParam.setDelFlag("0");
                List<AnaAnnotation> anaAnnotationList = anaAnnotationMapper.selectAnaAnnotationList(anaAnnotationParam);
                l.setAnaAnnotations(anaAnnotationList);
                if (!CollectionUtils.isEmpty(anaAnnotationList)) {
                    // 点查询
                    anaAnnotationList.forEach(anaAnnotation -> {
                        AnaPoint anaPointParam = new AnaPoint();
                        anaPointParam.setDelFlag("0");
                        anaPointParam.setAnnotationCode(anaAnnotation.getCode());
                        List<AnaPoint> anaPoints = anaPointMapper.selectAnaPointList(anaPointParam);
                        anaAnnotation.setAnaPointList(anaPoints);
                    });
                }

                // 查询诊断单
                AnaForm anaFormParam = new AnaForm();
                anaFormParam.setDelFlag("0");
                anaFormParam.setSectionId(l.getId());
                List<AnaForm> anaFormList = anaFormMapper.selectAnaFormList(anaFormParam);
                l.setAnaFormList(anaFormList);

            });
        }
        return sectionList;
    }
}
